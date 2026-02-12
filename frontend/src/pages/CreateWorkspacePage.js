// LabelOS - Create Workspace Page (After Subscription)
import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Building2, ArrowRight, Loader2, CheckCircle } from 'lucide-react';
import './CreateWorkspacePage.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

const CreateWorkspacePage = () => {
  const navigate = useNavigate();
  const { user, token, refreshUser } = useAuth();
  const [workspaceName, setWorkspaceName] = useState('');
  const [loading, setLoading] = useState(false);
  const [checking, setChecking] = useState(true);
  const [hasAccess, setHasAccess] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(false);

  useEffect(() => {
    checkAccess();
  }, [token]);

  const checkAccess = async () => {
    if (!token) {
      navigate('/login');
      return;
    }

    try {
      const res = await fetch(`${API_URL}/api/billing/check-access`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await res.json();

      if (!data.has_access) {
        // No subscription - redirect to pricing
        navigate('/pricing');
        return;
      }

      setHasAccess(true);
      
      // Pre-fill workspace name from user name
      if (user?.name) {
        setWorkspaceName(`${user.name}'s Label`);
      }
    } catch (err) {
      setError('Erreur lors de la vérification de l\'accès');
    } finally {
      setChecking(false);
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    
    if (!workspaceName.trim()) {
      setError('Veuillez entrer un nom pour votre workspace');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const res = await fetch(`${API_URL}/api/billing/create-workspace`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          workspace_name: workspaceName.trim()
        })
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || 'Erreur lors de la création du workspace');
      }

      const data = await res.json();
      setSuccess(true);
      
      // Refresh auth context to get updated user data
      if (refreshUser) {
        await refreshUser();
      }

      // Redirect to dashboard after short delay
      setTimeout(() => {
        window.location.href = '/';
      }, 1500);

    } catch (err) {
      setError(err.message);
      setLoading(false);
    }
  };

  if (checking) {
    return (
      <div className="create-workspace-page">
        <div className="loading-container">
          <Loader2 className="spinner" />
          <p>Vérification de votre souscription...</p>
        </div>
      </div>
    );
  }

  if (success) {
    return (
      <div className="create-workspace-page">
        <div className="success-container">
          <CheckCircle className="success-icon" />
          <h1>Workspace créé !</h1>
          <p>Redirection vers votre dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="create-workspace-page" data-testid="create-workspace-page">
      <div className="create-workspace-container">
        <div className="create-workspace-header">
          <div className="icon-wrapper">
            <Building2 size={48} />
          </div>
          <h1>Créez votre Label</h1>
          <p>Dernière étape ! Donnez un nom à votre workspace.</p>
        </div>

        {error && (
          <div className="error-message" data-testid="create-workspace-error">
            {error}
          </div>
        )}

        <form onSubmit={handleCreate} className="create-workspace-form">
          <div className="form-group">
            <label htmlFor="workspaceName">Nom du Label</label>
            <input
              id="workspaceName"
              type="text"
              value={workspaceName}
              onChange={(e) => setWorkspaceName(e.target.value)}
              placeholder="Ex: Mon Label Records"
              maxLength={100}
              disabled={loading}
              data-testid="workspace-name-input"
            />
            <span className="char-count">{workspaceName.length}/100</span>
          </div>

          <button 
            type="submit" 
            className="create-btn"
            disabled={loading || !workspaceName.trim()}
            data-testid="create-workspace-btn"
          >
            {loading ? (
              <>
                <Loader2 className="btn-spinner" />
                Création en cours...
              </>
            ) : (
              <>
                Créer mon Label
                <ArrowRight size={20} />
              </>
            )}
          </button>
        </form>

        <div className="create-workspace-footer">
          <p>
            Vous pourrez modifier ce nom et configurer votre workspace
            dans les paramètres.
          </p>
        </div>
      </div>
    </div>
  );
};

export default CreateWorkspacePage;
