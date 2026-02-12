// LabelOS P0 - Welcome Hub Page
// The SINGLE entry point for all users
// Routes: /welcome

import { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../Auth';
import { Building2, Users, Play, ArrowRight, LogIn, Inbox, CheckCircle } from 'lucide-react';
import './WelcomeHub.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

export const WelcomeHubPage = () => {
  const navigate = useNavigate();
  const { isAuthenticated, token, user } = useAuth();
  const [membershipStatus, setMembershipStatus] = useState(null);
  const [loading, setLoading] = useState(true);

  // Fetch membership status for authenticated users
  useEffect(() => {
    const fetchStatus = async () => {
      if (!isAuthenticated || !token) {
        setLoading(false);
        return;
      }

      try {
        const res = await fetch(`${API_URL}/api/entry/membership-status`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (res.ok) {
          const data = await res.json();
          setMembershipStatus(data);
          
          // Auto-redirect if has active membership
          if (data.has_active_membership && data.primary_workspace) {
            navigate('/');
            return;
          }
        }
      } catch (err) {
        console.error('Failed to fetch membership status:', err);
      }
      setLoading(false);
    };

    fetchStatus();
  }, [isAuthenticated, token, navigate]);

  if (loading) {
    return (
      <div className="welcome-hub loading" data-testid="welcome-loading">
        <div className="loading-spinner"></div>
        <p>Chargement...</p>
      </div>
    );
  }

  return (
    <div className="welcome-hub" data-testid="welcome-hub">
      <div className="welcome-container">
        {/* Logo & Header */}
        <div className="welcome-header">
          <img src="/labelos-logo.png" alt="LabelOS" className="welcome-logo" />
          <h1>Bienvenue sur LabelOS</h1>
          <p>Le système d'exploitation pour labels de musique</p>
        </div>

        {/* Pending Requests Banner */}
        {membershipStatus?.has_pending_only && (
          <div className="pending-banner" data-testid="pending-banner">
            <Inbox size={20} />
            <span>Vous avez {membershipStatus.pending_count} demande(s) en attente</span>
            <Link to="/requests" className="banner-link">
              Voir mes demandes <ArrowRight size={16} />
            </Link>
          </div>
        )}

        {/* Entry Options */}
        <div className="welcome-options">
          {/* Join a Label */}
          <button
            className="welcome-option-card"
            onClick={() => navigate('/join')}
            data-testid="welcome-join-btn"
          >
            <div className="option-icon join">
              <Users size={32} />
            </div>
            <div className="option-content">
              <h3>Rejoindre un label</h3>
              <p>Demander l'accès à un workspace existant</p>
            </div>
            <ArrowRight size={20} className="option-arrow" />
          </button>

          {/* Create a Label */}
          <button
            className="welcome-option-card"
            onClick={() => navigate('/create-workspace')}
            data-testid="welcome-create-btn"
          >
            <div className="option-icon create">
              <Building2 size={32} />
            </div>
            <div className="option-content">
              <h3>Créer un label</h3>
              <p>Démarrer votre propre workspace</p>
            </div>
            <ArrowRight size={20} className="option-arrow" />
          </button>

          {/* Explore Demo */}
          <button
            className="welcome-option-card demo"
            onClick={() => navigate('/demo')}
            data-testid="welcome-demo-btn"
          >
            <div className="option-icon demo">
              <Play size={32} />
            </div>
            <div className="option-content">
              <h3>Explorer la démo</h3>
              <p>Découvrir LabelOS avec des données exemple</p>
            </div>
            <ArrowRight size={20} className="option-arrow" />
          </button>
        </div>

        {/* Footer Actions */}
        <div className="welcome-footer">
          {!isAuthenticated ? (
            <>
              <p>Déjà un compte ?</p>
              <button 
                className="login-link" 
                onClick={() => navigate('/login')}
                data-testid="welcome-login-link"
              >
                <LogIn size={16} /> Se connecter
              </button>
            </>
          ) : (
            <>
              {membershipStatus?.has_pending_only && (
                <button 
                  className="requests-link" 
                  onClick={() => navigate('/requests')}
                  data-testid="welcome-requests-link"
                >
                  <Inbox size={16} /> Voir mes demandes ({membershipStatus.pending_count})
                </button>
              )}
              {membershipStatus?.has_active_membership && (
                <button 
                  className="dashboard-link" 
                  onClick={() => navigate('/')}
                  data-testid="welcome-dashboard-link"
                >
                  <CheckCircle size={16} /> Accéder à mon workspace
                </button>
              )}
            </>
          )}
        </div>
      </div>

      {/* Decorative background */}
      <div className="welcome-bg-decoration"></div>
    </div>
  );
};

export default WelcomeHubPage;
